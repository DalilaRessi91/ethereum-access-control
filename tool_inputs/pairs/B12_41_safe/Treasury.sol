// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Treasury {
    address public immutable authorizer;

    constructor(address authorizer_) payable {
        authorizer = authorizer_;
    }

    receive() external payable {}

    // the authorizer reverts unless the caller is allowed
    function withdraw(address payable to, uint256 amount) external {
        (bool ok, ) = authorizer.call(abi.encodeWithSignature("check(address)", msg.sender));
        require(ok);
        to.transfer(amount);
    }
}
